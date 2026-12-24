// Project adapter for DiagramCascadeBuild: edge leads, port-anchored node spring.
// Original: assets/motions/source/demos/interaction/canvas-materialize-moves/DiagramCascadeBuild.tsx.
// Content, node drawing, camera and colors belong to the current film. No demo UI.
import React from 'react';
import {spring} from 'remotion';

const clamp = (x) => Math.max(0, Math.min(1, x));
export function cascadeState(frame, node, {fps = 30, lead = 10, edgeFrames = 16} = {}) {
  return {
    edge: 1 - (1 - clamp((frame - node.start + lead) / edgeFrames)) ** 3,
    reveal: frame < node.start ? 0 : spring({frame: frame - node.start, fps, config: {damping: 14, stiffness: 120}}),
  };
}
export function SvgCascade({frame, nodes, renderNode, fps = 30, lead = 10, edgeFrames = 16,
  color = '#327c70', lineWidth = 6, edgeColor, ...groupProps}) {
  const byId = new Map(nodes.map(n => [n.id, n]));
  return React.createElement('g', groupProps,
    nodes.map(n => {
      const parent = byId.get(n.parent);
      if (!parent) return null;
      const p = cascadeState(frame, n, {fps, lead, edgeFrames}).edge;
      const from = n.from || [parent.x, parent.y + (parent.height || 0) / 2];
      const to = n.to || [n.x, n.y - (n.height || 0) / 2];
      const middle = (from[1] + to[1]) / 2;
      return React.createElement('path', {key: 'edge-' + n.id,
        d: `M${from} C${from[0]},${middle} ${to[0]},${middle} ${to}`,
        pathLength: 1, strokeDasharray: 1, strokeDashoffset: 1 - p,
        fill: 'none', stroke: edgeColor ? edgeColor(n) : color,
        strokeWidth: lineWidth, strokeLinecap: 'round', opacity: p > 0 ? 1 : 0});
    }),
    nodes.map(n => {
      const state = cascadeState(frame, n, {fps, lead, edgeFrames});
      const top = -(n.height || 0) / 2;
      return React.createElement('g', {key: n.id, opacity: clamp(state.reveal),
        transform: `translate(${n.x} ${n.y}) translate(0 ${top}) scale(${state.reveal}) translate(0 ${-top})`}, renderNode(n, state));
    }));
}

export function SvgCamera({cx = 960, cy = 540, scale = 1, width = 1920, height = 1080, children}) {
  return React.createElement('g', {transform: `translate(${width / 2} ${height / 2}) scale(${scale}) translate(${-cx} ${-cy})`}, children);
}
