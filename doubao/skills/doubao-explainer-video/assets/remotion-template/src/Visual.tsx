import React from 'react';
import {TimelineScene, Visual as VisualData, Composition} from './types';
import {ResolvedTheme} from './theme';
import {SvgText, fitText} from './SvgText';
import {contentProgress, contentReveal} from './frame-state.mjs';

export type Bounds = {x: number; y: number; width: number; height: number};
type Props = {scene: TimelineScene; frame: number; fps: number; bounds: Bounds; theme: ResolvedTheme; composition: Composition};

function at(scene: TimelineScene, cue: string | undefined, index = 0, count = 1) {
  return cue ? scene.cueFrames[cue] : scene.leadFrames + scene.contentFrames * 0.58 * index / Math.max(1, count);
}
function reveal({scene, frame, fps}: Props, start: number) {
  return contentReveal(frame, scene, start, Math.min(fps * 0.65, scene.contentFrames / 4));
}
function movement(props: Props, p: number, index = 0) {
  const motion = props.scene.motion ?? 'build';
  if (motion === 'reveal') return undefined;
  if (motion === 'build') return `translate(0 ${28 * (1 - p)})`;
  const progress = contentProgress(props.frame, props.scene, props.scene.leadFrames, props.scene.contentFrames - 1);
  return `translate(${(1 - p) * (index % 2 ? -24 : 24)} ${8 * progress * p})`;
}
function fmt(value: number) {return Number(value.toPrecision(4)).toString();}

function Panel({bounds: b, theme: t, index = 0, emphasis = false}: {bounds: Bounds; theme: ResolvedTheme; index?: number; emphasis?: boolean}) {
  if (t.direction === 'minimal') return <rect x={b.x} y={b.y} width={b.width} height={b.height} rx={t.radius} fill={emphasis ? t.surface : 'none'} stroke={t.line} strokeWidth={1.5}/>;
  if (t.direction === 'cutout') return <g transform={`rotate(${index % 2 ? 1 : -1} ${b.x + b.width / 2} ${b.y + b.height / 2})`}>
    <rect x={b.x + 7} y={b.y + 8} width={b.width} height={b.height} rx={t.radius} fill={t.line}/>
    <rect x={b.x} y={b.y} width={b.width} height={b.height} rx={t.radius} fill={emphasis ? t.accentAlt : t.surface} stroke={t.ink} strokeWidth={3}/>
  </g>;
  if (t.direction === 'blueprint') return <g>
    <rect x={b.x} y={b.y} width={b.width} height={b.height} fill={t.surface} fillOpacity={0.9} stroke={emphasis ? t.accent : t.line} strokeWidth={2}/>
    {[0, 1].flatMap((i) => [0, 1].map((j) => <path key={`${i}-${j}`} d={`M ${b.x + i * b.width - (i ? 15 : -15)} ${b.y + j * b.height} H ${b.x + i * b.width} V ${b.y + j * b.height - (j ? 15 : -15)}`} fill="none" stroke={t.accent} strokeWidth={3}/>))}
  </g>;
  return <g><rect x={b.x} y={b.y} width={b.width} height={b.height} fill={t.surface}/><line x1={b.x} x2={b.x + b.width} y1={b.y} y2={b.y} stroke={emphasis ? t.accent : t.ink} strokeWidth={emphasis ? 7 : 2}/></g>;
}

function Badge({x, y, label, theme: t, r = 27}: {x: number; y: number; label: string; theme: ResolvedTheme; r?: number}) {
  return <g>
    {t.direction === 'blueprint' ? <path d={`M${x - r},${y - r} H${x + r * 0.65} L${x + r},${y - r * 0.65} V${y + r} H${x - r} Z`} fill={t.background} stroke={t.accent} strokeWidth={2}/>
      : t.direction === 'cutout' ? <rect x={x - r} y={y - r} width={r * 2} height={r * 2} rx={8} fill={t.accentAlt} stroke={t.ink} strokeWidth={3} transform={`rotate(-8 ${x} ${y})`}/>
      : t.direction === 'minimal' ? <circle cx={x} cy={y} r={r} fill={t.surface}/>
      : <circle cx={x} cy={y} r={r} fill={t.background} stroke={t.accent} strokeWidth={2}/>}
    <text x={x} y={y + r * 0.34} textAnchor="middle" fontSize={r} fill={t.direction === 'cutout' ? t.ink : t.accent}>{label}</text>
  </g>;
}

function Steps(props: Props & {visual: Extract<VisualData, {kind: 'steps'}>}) {
  const {visual, scene, bounds: b, theme: t, composition} = props;
  const vertical = composition === 'split' || composition === 'stack';
  const tiles = composition === 'poster' && visual.items.length > 2;
  const cols = tiles ? 2 : vertical ? 1 : visual.items.length;
  const rows = Math.ceil(visual.items.length / cols);
  const gap = tiles ? 32 : vertical ? 18 : 30;
  const cellW = (b.width - gap * (cols - 1)) / cols;
  const cellH = (b.height - gap * (rows - 1)) / rows;
  return <g>{visual.items.map((item, index) => {
    const p = reveal(props, at(scene, item.cue, index, visual.items.length));
    const col = index % cols, row = Math.floor(index / cols);
    const x = b.x + col * (cellW + gap), y = b.y + row * (cellH + gap);
    const useCard = vertical || tiles || t.direction === 'cutout';
    const compact = vertical && cellH < 175;
    const textX = vertical ? x + 104 : x + 24;
    const textY = vertical ? y + 21 : y + Math.min(140, cellH * 0.35);
    const labelH = compact ? cellH * 0.39 : cellH * (vertical ? 0.3 : 0.25);
    return <g key={index} opacity={0.16 + 0.84 * p} transform={movement(props, p, index)}>
      {useCard ? <Panel bounds={{x, y, width: cellW, height: cellH}} theme={t} index={index} emphasis={index === 0}/> : null}
      <Badge x={vertical ? x + 48 : x + cellW / 2} y={vertical ? y + cellH / 2 : y + 64} label={String(index + 1).padStart(2, '0')} theme={t} r={vertical ? 27 : 34}/>
      {!vertical && !tiles && index < visual.items.length - 1 ? <path d={`M${x + cellW / 2 + 46} ${y + 64} H${x + cellW + gap + cellW / 2 - 46}`} fill="none" stroke={t.accent} strokeWidth={2} strokeDasharray={t.direction === 'blueprint' ? '7 8' : undefined} pathLength={1} strokeDashoffset={1 - p} opacity={p}/> : null}
      <SvgText text={item.label} x={textX} y={textY} width={cellW - (vertical ? 128 : 48)} height={labelH} size={vertical ? 35 : visual.items.length > 3 ? 34 : 45} minSize={23} fill={t.ink} align={vertical ? 'start' : 'middle'}/>
      <SvgText text={item.detail ?? ''} x={textX} y={textY + labelH + 10} width={cellW - (vertical ? 128 : 48)} height={vertical ? cellH - labelH - 40 : cellH - labelH - (textY - y) - 26} size={compact ? 23 : 28} minSize={18} fill={t.secondary} align={vertical ? 'start' : 'middle'}/>
    </g>;
  })}</g>;
}

function Curve(props: Props & {visual: Extract<VisualData, {kind: 'curve'}>}) {
  const {visual, scene, frame, bounds: b, theme: t} = props;
  const left = b.x + 88, right = b.x + b.width - 34;
  const top = b.y + 68, bottom = b.y + b.height - 135;
  const height = bottom - top, width = right - left;
  const minimum = Math.min(0, ...visual.values), maximum = Math.max(...visual.values);
  const range = maximum - minimum || 1;
  const points = visual.values.map((value, index) => ({x: left + index * width / (visual.values.length - 1), y: bottom - (value - minimum) * height / range}));
  const start = at(scene, visual.cue);
  const progress = contentProgress(frame, scene, start, (scene.leadFrames + scene.contentFrames - start) * 0.85);
  const fractionalIndex = progress * (points.length - 1);
  const index = Math.min(points.length - 2, Math.floor(fractionalIndex));
  const between = fractionalIndex - index;
  const marker = {x: points[index].x + (points[index + 1].x - points[index].x) * between, y: points[index].y + (points[index + 1].y - points[index].y) * between};
  const partial = [...points.slice(0, index + 1), marker];
  const flat = partial.map((point) => `${point.x},${point.y}`).join(' ');
  return <g>
    {t.direction === 'cutout' ? <Panel bounds={b} theme={t}/> : null}
    <SvgText text={visual.yLabel} x={left} y={b.y + 3} width={width} height={50} size={26} fill={t.secondary}/>
    {[0, 0.5, 1].map((ratio) => <g key={ratio}>
      <line x1={left} y1={bottom - height * ratio} x2={right} y2={bottom - height * ratio} stroke={t.line} strokeWidth={1.3} strokeDasharray={t.direction === 'blueprint' ? '5 7' : undefined}/>
      <text x={left - 18} y={bottom - height * ratio + 8} textAnchor="end" fill={t.secondary} fontSize={23}>{fmt(minimum + range * ratio)}</text>
    </g>)}
    <path d={`M ${left} ${top} V ${bottom} H ${right}`} fill="none" stroke={t.secondary} strokeWidth={2}/>
    {t.direction === 'minimal' || t.direction === 'editorial' ? <polygon points={`${left},${bottom} ${flat} ${marker.x},${bottom}`} fill={t.accent} opacity={0.08}/> : null}
    <polyline points={points.map((point) => `${point.x},${point.y}`).join(' ')} fill="none" stroke={t.line} strokeWidth={2}/>
    <polyline points={flat} fill="none" stroke={t.accent} strokeWidth={t.direction === 'cutout' ? 8 : 5} strokeLinejoin="round" strokeLinecap="round"/>
    <circle cx={marker.x} cy={marker.y} r={t.direction === 'cutout' ? 12 : 8} fill={t.accent} stroke={t.background} strokeWidth={3}/>
    {points.map((point, pointIndex) => pointIndex % Math.ceil(points.length / 6) === 0 || pointIndex === points.length - 1 ? <text key={pointIndex} x={point.x} y={bottom + 34} textAnchor="middle" fill={t.secondary} fontSize={22}>{pointIndex + 1}</text> : null)}
    <SvgText text={visual.xLabel} x={left} y={bottom + 42} width={width} height={37} size={23} fill={t.secondary} align="end"/>
    <SvgText text={visual.sourceLabel} x={left} y={bottom + 87} width={width} height={44} size={21} fill={t.secondary}/>
  </g>;
}

function TextScene(props: Props & {visual: Extract<VisualData, {kind: 'text'}>}) {
  const {visual, scene, bounds: b, theme: t, composition} = props;
  const p = reveal(props, at(scene, visual.cue));
  const centered = composition === 'center' || composition === 'poster';
  const margin = t.direction === 'cutout' ? 45 : 0;
  const statementHeight = Math.min(b.height * 0.58, 360);
  return <g opacity={p} transform={movement(props, p)}>
    {t.direction === 'cutout' ? <Panel bounds={b} theme={t} emphasis/> : null}
    {t.direction === 'editorial' ? <g><path d={`M${b.x + margin} ${b.y + 22} H${b.x + margin + 92}`} stroke={t.accent} strokeWidth={6}/><text x={b.x + b.width - 120} y={b.y + 125} fontSize={185} fill={t.accent} opacity={0.16}>“</text></g> : null}
    {t.direction === 'blueprint' ? <g><path d={`M${b.x + 20} ${b.y + 18} H${b.x} V${b.y + 65} M${b.x + b.width - 20} ${b.y + 18} H${b.x + b.width} V${b.y + 65}`} stroke={t.accent} strokeWidth={3} fill="none"/></g> : null}
    {t.direction === 'minimal' ? <circle cx={centered ? b.x + b.width / 2 : b.x + 8} cy={b.y + 20} r={7} fill={t.accent}/> : null}
    <SvgText text={visual.statement} x={b.x + margin} y={b.y + 72} width={b.width - 2 * margin} height={statementHeight} size={composition === 'poster' ? 102 : composition === 'split' ? 71 : 87} minSize={32} fill={t.ink} align={centered ? 'middle' : 'start'} lineHeight={1.32}/>
    <SvgText text={visual.supporting} x={b.x + margin} y={b.y + 88 + statementHeight} width={b.width - 2 * margin} height={b.height - statementHeight - 108} size={31} minSize={22} fill={t.secondary} align={centered ? 'middle' : 'start'} lineHeight={1.5}/>
  </g>;
}

function Comparison(props: Props & {visual: Extract<VisualData, {kind: 'comparison'}>}) {
  const {visual, scene, bounds: b, theme: t, composition} = props;
  const vertical = composition === 'split' || composition === 'stack';
  const gap = vertical ? 28 : 42;
  const conclusion = visual.conclusion ? fitText({text: visual.conclusion, width: b.width, height: Math.min(144, b.height * 0.24), size: 30, minSize: 22}) : null;
  const usableH = b.height - (conclusion ? conclusion.height + 26 : 0);
  const cellW = vertical ? b.width : (b.width - gap) / 2;
  const cellH = vertical ? (usableH - gap) / 2 : usableH;
  const start = at(scene, visual.cue);
  return <g>{[visual.left, visual.right].map((item, index) => {
    const p = reveal(props, start + (scene.motion === 'reveal' ? 0 : index * Math.min(props.fps * 0.4, scene.contentFrames / 5)));
    const x = b.x + (vertical ? 0 : index * (cellW + gap));
    const y = b.y + (vertical ? index * (cellH + gap) : 0);
    const pad = 28;
    const fieldGap = 14;
    const textWidth = cellW - pad * 2;
    const fields = [
      {text: item.label, preferred: vertical ? 33 : 38, minimum: 23, weight: 0.25, color: t.secondary},
      ...(item.value ? [{text: item.value, preferred: vertical ? 58 : 81, minimum: 27, weight: 0.35, color: t.accent}] : []),
      ...(item.detail ? [{text: item.detail, preferred: vertical ? 25 : 29, minimum: 18, weight: 0.4, color: t.ink}] : []),
    ];
    const totalWeight = fields.reduce((sum, field) => sum + field.weight, 0);
    const textHeight = cellH - pad * 2 - fieldGap * (fields.length - 1);
    let nextY = y + pad;
    const positioned = fields.map((field) => {
      const fitted = fitText({text: field.text, width: textWidth, height: textHeight * field.weight / totalWeight, size: field.preferred, minSize: field.minimum, lineHeight: 1.4});
      const positionedField = {...field, fitted, y: nextY};
      nextY += fitted.height + fieldGap;
      return positionedField;
    });
    return <g key={index} opacity={p} transform={movement(props, p, index)}>
      <Panel bounds={{x, y, width: cellW, height: cellH}} theme={t} index={index} emphasis={index === 1}/>
      {positioned.map((field, fieldIndex) => <SvgText key={fieldIndex} text={field.text} x={x + pad} y={field.y} width={textWidth} height={field.fitted.height} size={field.fitted.size} minSize={field.fitted.size} fill={field.color} lineHeight={1.4}/>)}
    </g>;
  })}
    {visual.conclusion && conclusion ? <SvgText text={visual.conclusion} x={b.x} y={b.y + usableH + 26} width={b.width} height={conclusion.height} size={conclusion.size} minSize={conclusion.size} fill={t.ink} align={composition === 'center' || composition === 'poster' ? 'middle' : 'start'} opacity={reveal(props, start)}/> : null}
  </g>;
}

type NodePosition = Bounds & {id: string; cx: number; cy: number};
function Diagram(props: Props & {visual: Extract<VisualData, {kind: 'diagram'}>}) {
  const {visual, scene, bounds: b, theme: t, composition} = props;
  type Point = {x: number; y: number};
  type RoutedEdge = {from: string; to: string; points: Point[]; labelBox: Bounds | null; labelSize: number};
  const fail = (message: string): never => {throw Object.assign(new Error(`[DIAGRAM_LAYOUT_AMBIGUOUS] ${message} Change composition or arrangement, or split this relationship into multiple scenes.`), {code: 'DIAGRAM_LAYOUT_AMBIGUOUS'});};
  const radial = visual.arrangement === 'radial';
  const vertical = composition === 'split' || composition === 'stack';
  // Keep a routing channel around the nodes. A skipped edge must be able to
  // bypass intervening cards rather than disappearing beneath one of them.
  const inner = {x: b.x + 96, y: b.y + 96, width: b.width - 192, height: b.height - 192};
  const cols = radial ? 1 : vertical ? visual.nodes.length > 4 ? 2 : 1 : Math.min(4, visual.nodes.length);
  const rows = Math.ceil(visual.nodes.length / cols);
  const nodeW = radial ? Math.min(275, inner.width * 0.28) : vertical && cols === 1 ? Math.min(550, inner.width) : (inner.width - 80 * (cols - 1)) / cols;
  const nodeH = radial ? Math.min(155, inner.height * 0.25) : Math.min(vertical ? 120 : 190, (inner.height - 36 * (rows - 1)) / rows);
  const positions: NodePosition[] = visual.nodes.map((node, index) => {
    let cx: number, cy: number;
    if (radial) {
      const theta = (index - 1) / Math.max(1, visual.nodes.length - 1) * Math.PI * 2 - Math.PI / 2;
      cx = inner.x + inner.width / 2 + (index === 0 ? 0 : Math.cos(theta) * (inner.width - nodeW - 24) / 2);
      cy = inner.y + inner.height / 2 + (index === 0 ? 0 : Math.sin(theta) * (inner.height - nodeH - 24) / 2);
    } else {
      const col = index % cols, row = Math.floor(index / cols);
      cx = vertical && cols === 1 ? inner.x + inner.width / 2 : inner.x + nodeW / 2 + col * (nodeW + 80);
      cy = rows === 1 ? inner.y + inner.height / 2 : inner.y + nodeH / 2 + row * (inner.height - nodeH) / (rows - 1);
    }
    return {id: node.id, cx, cy, x: cx - nodeW / 2, y: cy - nodeH / 2, width: nodeW, height: nodeH};
  });
  const overlaps = (a: Bounds, z: Bounds, padding = 0) => a.x - padding < z.x + z.width && a.x + a.width + padding > z.x && a.y - padding < z.y + z.height && a.y + a.height + padding > z.y;
  for (let i = 0; i < positions.length; i++) for (let j = i + 1; j < positions.length; j++) {
    if (overlaps(positions[i], positions[j], 8)) fail(`Nodes ${positions[i].id} and ${positions[j].id} overlap.`);
  }
  const lookup = new Map(positions.map((position) => [position.id, position]));
  const boundary = (a: NodePosition, target: NodePosition): Point => {
    const dx = target.cx - a.cx, dy = target.cy - a.cy;
    const scale = 1 / Math.max(Math.abs(dx) / (a.width / 2 + 10), Math.abs(dy) / (a.height / 2 + 10), 0.001);
    return {x: a.cx + dx * scale, y: a.cy + dy * scale};
  };
  const distance = (a: Point, z: Point) => Math.hypot(z.x - a.x, z.y - a.y);
  const clean = (points: Point[]) => points.filter((point, index) => index === 0 || distance(point, points[index - 1]) > 0.01);
  const cross = (a: Point, z: Point, q: Point) => (z.x - a.x) * (q.y - a.y) - (z.y - a.y) * (q.x - a.x);
  const segmentCrosses = (a: Point, z: Point, c: Point, d: Point) => {
    if (Math.max(a.x, z.x) < Math.min(c.x, d.x) - 0.01 || Math.max(c.x, d.x) < Math.min(a.x, z.x) - 0.01 || Math.max(a.y, z.y) < Math.min(c.y, d.y) - 0.01 || Math.max(c.y, d.y) < Math.min(a.y, z.y) - 0.01) return false;
    return cross(a, z, c) * cross(a, z, d) <= 0.01 && cross(c, d, a) * cross(c, d, z) <= 0.01;
  };
  const segmentHitsBox = (a: Point, z: Point, box: Bounds, padding = 0) => {
    const x = box.x - padding, y = box.y - padding, right = box.x + box.width + padding, bottom = box.y + box.height + padding;
    if ((a.x >= x && a.x <= right && a.y >= y && a.y <= bottom) || (z.x >= x && z.x <= right && z.y >= y && z.y <= bottom)) return true;
    const corners = [{x, y}, {x: right, y}, {x: right, y: bottom}, {x, y: bottom}];
    return corners.some((point, index) => segmentCrosses(a, z, point, corners[(index + 1) % 4]));
  };
  const pointOnPath = (points: Point[], progress: number) => {
    const lengths = points.slice(1).map((point, index) => distance(points[index], point));
    let remaining = lengths.reduce((sum, value) => sum + value, 0) * progress;
    const partial = [points[0]];
    for (let i = 0; i < lengths.length; i++) {
      const a = points[i], z = points[i + 1];
      if (remaining <= lengths[i] || i === lengths.length - 1) {
        const ratio = Math.max(0, Math.min(1, remaining / Math.max(0.001, lengths[i])));
        const point = {x: a.x + (z.x - a.x) * ratio, y: a.y + (z.y - a.y) * ratio};
        partial.push(point);
        return {point, partial, angle: Math.atan2(z.y - a.y, z.x - a.x)};
      }
      partial.push(z); remaining -= lengths[i];
    }
    return {point: points[0], partial, angle: 0};
  };
  const within = (point: Point) => point.x >= b.x && point.x <= b.x + b.width && point.y >= b.y && point.y <= b.y + b.height;
  const routes: RoutedEdge[] = [];
  for (const edge of visual.edges) {
    const from = lookup.get(edge.from), to = lookup.get(edge.to);
    if (!from || !to || from === to) fail(`Edge ${edge.from} → ${edge.to} cannot be routed.`);
    const source = from!, target = to!;
    const reverse = visual.edges.some((other) => other.from === edge.to && other.to === edge.from);
    const labelWidth = edge.label ? Math.min(260, Math.max(96, Array.from(edge.label).length * 20 + 24)) : 0;
    const labelFit = edge.label ? fitText({text: edge.label, width: labelWidth - 16, height: 52, size: 20, minSize: 15, lineHeight: 1.3}) : null;
    const candidates: Point[][] = reverse ? [] : [[boundary(source, target), boundary(target, source)]];
    const topFirst = positions.indexOf(source) < positions.indexOf(target);
    for (let level = 0; level < 3; level++) {
      const offset = 52 + level * 22;
      const top = Math.min(source.y, target.y) - offset, bottom = Math.max(source.y + source.height, target.y + target.height) + offset;
      const left = Math.min(source.x, target.x) - offset, right = Math.max(source.x + source.width, target.x + target.width) + offset;
      const upper = [{x: source.cx, y: source.y - 10}, {x: source.cx, y: top}, {x: target.cx, y: top}, {x: target.cx, y: target.y - 10}];
      const lower = [{x: source.cx, y: source.y + source.height + 10}, {x: source.cx, y: bottom}, {x: target.cx, y: bottom}, {x: target.cx, y: target.y + target.height + 10}];
      const leftRoute = [{x: source.x - 10, y: source.cy}, {x: left, y: source.cy}, {x: left, y: target.cy}, {x: target.x - 10, y: target.cy}];
      const rightRoute = [{x: source.x + source.width + 10, y: source.cy}, {x: right, y: source.cy}, {x: right, y: target.cy}, {x: target.x + target.width + 10, y: target.cy}];
      candidates.push(...(topFirst ? [upper, lower, leftRoute, rightRoute] : [lower, upper, rightRoute, leftRoute]));
    }
    let chosen: RoutedEdge | null = null;
    for (const rawPoints of candidates) {
      const points = clean(rawPoints);
      if (points.length < 2 || points.some((point) => !within(point))) continue;
      if (points.slice(1).some((point, i) => positions.some((node) => segmentHitsBox(points[i], point, node, node === source || node === target ? 8 : 12)))) continue;
      if (routes.some((route) => {
        const sharedNode = route.from === edge.from || route.to === edge.from || route.from === edge.to || route.to === edge.to;
        const opposite = route.from === edge.to && route.to === edge.from;
        if (sharedNode && !opposite) return false;
        return points.slice(1).some((point, i) => route.points.slice(1).some((end, j) => segmentCrosses(points[i], point, route.points[j], end)));
      })) continue;
      const middle = pointOnPath(points, 0.5).point;
      const labelBox = labelFit ? {x: middle.x - labelWidth / 2, y: middle.y - (labelFit.height + 12) / 2, width: labelWidth, height: labelFit.height + 12} : null;
      if (labelBox && (!within({x: labelBox.x, y: labelBox.y}) || !within({x: labelBox.x + labelBox.width, y: labelBox.y + labelBox.height}) || positions.some((node) => overlaps(labelBox, node, 7)) || routes.some((route) => route.labelBox && overlaps(labelBox, route.labelBox, 8)))) continue;
      if (labelBox && routes.some((route) => route.points.slice(1).some((point, i) => segmentHitsBox(route.points[i], point, labelBox, 5)))) continue;
      if (points.slice(1).some((point, i) => routes.some((route) => route.labelBox && segmentHitsBox(points[i], point, route.labelBox, 5)))) continue;
      chosen = {from: edge.from, to: edge.to, points, labelBox, labelSize: labelFit?.size ?? 20}; break;
    }
    if (!chosen) fail(`Edge ${edge.from} → ${edge.to} has no unambiguous route around nodes, labels and unrelated edges.`);
    routes.push(chosen!);
  }
  const diagramProgress = reveal(props, scene.leadFrames);
  return <g data-diagram="true" transform={movement(props, diagramProgress)}>
    {visual.edges.map((edge, index) => {
      const sourceIndex = visual.nodes.findIndex((node) => node.id === edge.from);
      const targetIndex = visual.nodes.findIndex((node) => node.id === edge.to);
      const start = Math.max(at(scene, visual.nodes[sourceIndex].cue, sourceIndex, visual.nodes.length), at(scene, visual.nodes[targetIndex].cue, targetIndex, visual.nodes.length));
      const p = reveal(props, start);
      const route = routes[index];
      const drawn = pointOnPath(route.points, p);
      return <g key={index} opacity={p} data-edge-from={edge.from} data-edge-to={edge.to}>
        <path d={drawn.partial.map((point, i) => `${i ? 'L' : 'M'}${point.x} ${point.y}`).join(' ')} fill="none" stroke={t.accent} strokeWidth={t.direction === 'cutout' ? 4 : 2.5} strokeDasharray={t.direction === 'blueprint' ? '7 6' : undefined}/>
        <path d="M0 0 L-12 -6 L-12 6 Z" fill={t.accent} transform={`translate(${drawn.point.x} ${drawn.point.y}) rotate(${drawn.angle * 180 / Math.PI})`}/>
        {edge.label && route.labelBox ? <g><rect {...route.labelBox} fill={t.background}/><SvgText text={edge.label} x={route.labelBox.x + 8} y={route.labelBox.y + 6} width={route.labelBox.width - 16} height={route.labelBox.height - 12} size={route.labelSize} minSize={route.labelSize} lineHeight={1.3} fill={t.secondary} align="middle"/></g> : null}
      </g>;
    })}
    {visual.nodes.map((node, index) => {
      const position = positions[index];
      const p = reveal(props, at(scene, node.cue, index, visual.nodes.length));
      const compact = position.height < 125;
      return <g key={node.id} opacity={p} data-node={node.id}>
        <Panel bounds={position} theme={t} index={index} emphasis={radial && index === 0}/>
        <SvgText text={node.label} x={position.x + 18} y={position.y + (compact ? 12 : 23)} width={position.width - 36} height={node.detail ? position.height * 0.38 : position.height - 36} size={radial ? 28 : 33} minSize={20} fill={t.ink} align="middle"/>
        {node.detail ? <SvgText text={node.detail} x={position.x + 18} y={position.y + position.height * 0.47} width={position.width - 36} height={position.height * 0.43} size={compact ? 19 : 22} minSize={15} fill={t.secondary} align="middle"/> : null}
      </g>;
    })}
  </g>;
}

export function Visual(props: Props) {
  const visual = props.scene.visual;
  if (visual.kind === 'steps') return <Steps {...props} visual={visual}/>;
  if (visual.kind === 'curve') return <Curve {...props} visual={visual}/>;
  if (visual.kind === 'comparison') return <Comparison {...props} visual={visual}/>;
  if (visual.kind === 'diagram') return <Diagram {...props} visual={visual}/>;
  if (visual.kind !== 'text') throw new Error('Custom visuals must be rendered by SceneFrame');
  return <TextScene {...props} visual={visual}/>;
}
