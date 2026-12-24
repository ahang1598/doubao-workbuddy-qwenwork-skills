// Project adapter for CardFlipReveal's paired faces and angle-driven lighting.
// Original: assets/motions/source/demos/transition/card-flip-reveal/CardFlipReveal.tsx.
// Original library/NOTICE and licenses remain unchanged. This adapter is native SVG:
// no foreignObject, preserve-3d, CSS backface culling, or independent fragment morph.
import React from 'react';
import {Easing, spring} from 'remotion';

const clamp = (x) => Math.max(0, Math.min(1, x));
const flipEase = Easing.bezier(.55, 0, .3, 1);
const anticipateEase = Easing.bezier(.22, 1, .36, 1);
export function sourceFlipAngle(frame, start = 0, fps = 30) {
  const f = (frame - start) * 30 / fps;
  if (f < 4) return -10 * anticipateEase(clamp(f / 4));
  if (f < 20) return -10 + 204 * flipEase(clamp((f - 4) / 16));
  return 194 - 14 * spring({frame: f - 20, fps: 30, config: {damping: 15, stiffness: 190}});
}

// Rotate a planar point about a real shared hinge, then project to the SVG plane.
export function projectHinge(point, hinge, angle, focal = 2400) {
  const [[ax, ay], [bx, by]] = hinge;
  const length = Math.hypot(bx - ax, by - ay);
  if (!(length > 0) || !(focal > 0)) throw new Error('Nonzero hinge and positive focal required');
  const ux = (bx - ax) / length, uy = (by - ay) / length;
  const dx = point[0] - ax, dy = point[1] - ay;
  const along = dx * ux + dy * uy, across = -dx * uy + dy * ux;
  const rad = angle * Math.PI / 180, c = Math.cos(rad), z = across * Math.sin(rad);
  const scale = focal / Math.max(focal * .05, focal - z);
  return [ax + (ux * along - uy * across * c) * scale,
    ay + (uy * along + ux * across * c) * scale, z];
}

export function ProjectedFace({points, hinge, angle = 0, front = '#fff7e8', back = '#dbc49b',
  stroke = '#897457', strokeWidth = 1.5, focal = 2400, renderSurface, ...groupProps}) {
  const project = (p) => projectHinge(p, hinge, angle, focal);
  const facingFront = Math.cos(angle * Math.PI / 180) >= 0;
  const projected = points.map(project), polygon = projected.map(p => p.slice(0, 2).join(',')).join(' ');
  const shade = .32 * (1 - Math.abs(Math.cos(angle * Math.PI / 180)));
  return React.createElement('g', groupProps,
    React.createElement('polygon', {points: polygon, fill: facingFront ? front : back, stroke, strokeWidth, strokeLinejoin: 'round'}),
    React.createElement('polygon', {points: polygon, fill: '#13202b', opacity: shade, pointerEvents: 'none'}),
    renderSurface ? renderSurface({project, facingFront, shade}) : null);
}
